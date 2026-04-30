#!/usr/bin/env python3
#
# flamegraph.py		flame stack grapher.
#
# This takes stack samples and renders a call graph, allowing hot functions
# and codepaths to be quickly identified.  Stack samples can be generated using
# tools such as DTrace, perf, SystemTap, and Instruments.
#
# USAGE: ./flamegraph.py [options] input.txt > graph.svg
#
#        grep funcA input.txt | ./flamegraph.py [options] > graph.svg
#
# Then open the resulting .svg in a web browser, for interactivity: mouse-over
# frames for info, click to zoom, and ctrl-F to search.
#
# Options are listed in the usage message (--help).
#
# The input is stack frames and sample counts formatted as single lines.  Each
# frame in the stack is semicolon separated, with a space and count at the end
# of the line.  These can be generated for Linux perf script output using
# stackcollapse-perf.py, for DTrace using stackcollapse.py, and for other tools
# using the other stackcollapse programs.  Example input:
#
#  swapper;start_kernel;rest_init;cpu_idle;default_idle;native_safe_halt 1
#
# An optional extra column of counts can be provided to generate a differential
# flame graph of the counts, colored red for more, and blue for less.  This
# can be useful when using flame graphs for non-regression testing.
# See the header comment in the difffolded.py program for instructions.
#
# The input functions can optionally have annotations at the end of each
# function name, following a precedent by some tools (Linux perf's _[k]):
# 	_[k] for kernel
#	_[i] for inlined
#	_[j] for jit
#	_[w] for waker
# Some of the stackcollapse programs support adding these annotations, eg,
# stackcollapse-perf.py --kernel --jit. They are used merely for colors by
# some palettes, eg, flamegraph.py --color=java.
#
# The output flame graph shows relative presence of functions in stack samples.
# The ordering on the x-axis has no meaning; since the data is samples, time
# order of events is not known.  The order used sorts function names
# alphabetically.
#
# While intended to process stack samples, this can also process stack traces.
# For example, tracing stacks for memory allocation, or resource usage.  You
# can use --title to set the title to reflect the content, and --countname
# to change "samples" to "bytes" etc.
#
# There are a few different palettes, selectable using --color.  By default,
# the colors are selected at random (except for differentials).  Functions
# called "-" will be printed gray, which can be used for stack separators (eg,
# between user and kernel stacks).
#
# HISTORY
#
# This was inspired by Neelakanth Nadgir's excellent function_call_graph.rb
# program, which visualized function entry and return trace events.  As Neel
# wrote: "The output displayed is inspired by Roch's CallStackAnalyzer which
# was in turn inspired by the work on vftrace by Jan Boerhout".  See:
# https://blogs.oracle.com/realneel/entry/visualizing_callstacks_via_dtrace_and
#
# Copyright 2016 Netflix, Inc.
# Copyright 2011 Joyent, Inc.  All rights reserved.
# Copyright 2011 Brendan Gregg.  All rights reserved.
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
# 11-Oct-2014	Adrien Mahieux	Added zoom.
# 21-Nov-2013   Shawn Sterling  Added consistent palette file option
# 17-Mar-2013   Tim Bunce       Added options and more tunables.
# 15-Dec-2011	Dave Pacheco	Support for frames with whitespace.
# 10-Sep-2011	Brendan Gregg	Created this.

from __future__ import annotations

import argparse
import fileinput
import html
import json
import math
import os
import random
import re
import sys


USAGE = """USAGE: %(prog)s [options] infile > outfile.svg

	--title TEXT     # change title text
	--subtitle TEXT  # second level title (optional)
	--width NUM      # width of image (default 1200)
	--height NUM     # height of each frame (default 16)
	--minwidth NUM   # omit smaller functions. In pixels or use "%%" for
	                 # percentage of time (default 0.1 pixels)
	--fonttype FONT  # font type (default "Verdana")
	--fontsize NUM   # font size (default 12)
	--countname TEXT # count type label (default "samples")
	--nametype TEXT  # name type label (default "Function:")
	--colors PALETTE # set color palette. choices are: hot (default), mem,
	                 # io, wakeup, chain, java, js, python, red, green, blue,
	                 # aqua, yellow, purple, orange
	--bgcolors COLOR # set background colors. gradient choices are yellow
	                 # (default), blue, green, grey; flat colors use "#rrggbb"
	--hash           # colors are keyed by function name hash
	--random         # colors are randomly generated
	--cp             # use consistent palette (palette.map)
	--reverse        # generate stack-reversed flame graph
	--inverted       # icicle graph
	--flamechart     # produce a flame chart (sort by time, do not merge stacks)
	--negate         # switch differential hues (blue<->red)
	--notes TEXT     # add notes comment in SVG (for debugging)
	--help           # this message

	eg,
	%(prog)s --title="Flame Graph: malloc()" trace.txt > graph.svg
"""


class SVG:
    def __init__(self, encoding: str | None, notes: str):
        self.encoding = encoding
        self.notes = notes
        self._parts: list[str] = []

    def header(self, width: float, height: float) -> None:
        enc_attr = f' encoding="{html.escape(self.encoding, quote=True)}"' if self.encoding else ""
        self._parts.append(
            f"""<?xml version="1.0"{enc_attr} standalone="no"?>
<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">
<svg version="1.1" width="{width:g}" height="{height:g}" onload="init(evt)" viewBox="0 0 {width:g} {height:g}" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">
<!-- Flame graph stack visualization. See https://github.com/brendangregg/FlameGraph for latest version, and http://www.brendangregg.com/flamegraphs.html for examples. -->
<!-- NOTES: {html.escape(self.notes)} -->
"""
        )

    def include(self, content: str) -> None:
        self._parts.append(content)

    @staticmethod
    def color_allocate(r: int, g: int, b: int) -> str:
        return f"rgb({r},{g},{b})"

    def group_start(self, attr: dict[str, str]) -> None:
        g_attr: list[str] = []
        for key in ("id", "class"):
            if key in attr:
                g_attr.append(f'{key}="{html.escape(str(attr[key]), quote=True)}"')
        if attr.get("g_extra"):
            g_attr.append(attr["g_extra"])

        if attr.get("href"):
            a_attr = [f'xlink:href="{html.escape(str(attr["href"]), quote=True)}"']
            a_attr.append(f'target="{html.escape(str(attr.get("target", "_top")), quote=True)}"')
            if attr.get("a_extra"):
                a_attr.append(attr["a_extra"])
            self._parts.append(f'<a {" ".join(a_attr + g_attr)}>\n')
        else:
            self._parts.append(f'<g {" ".join(g_attr)}>\n')

        if attr.get("title"):
            self._parts.append(f"<title>{html.escape(str(attr['title']))}</title>")

    def group_end(self, attr: dict[str, str] | None = None) -> None:
        attr = attr or {}
        self._parts.append("</a>\n" if attr.get("href") else "</g>\n")

    def filled_rectangle(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        fill: str,
        extra: str = "",
    ) -> None:
        x1s = f"{x1:0.1f}"
        x2s = f"{x2:0.1f}"
        width = f"{x2 - x1:0.1f}"
        height = f"{y2 - y1:0.1f}"
        self._parts.append(
            f'<rect x="{x1s}" y="{y1}" width="{width}" height="{height}" fill="{fill}" {extra} />\n'
        )

    def string_ttf(
        self,
        element_id: str | None,
        x: float,
        y: float,
        text: str,
        extra: str = "",
    ) -> None:
        id_attr = f'id="{html.escape(element_id, quote=True)}"' if element_id is not None else ""
        self._parts.append(
            f'<text {id_attr} x="{x:0.2f}" y="{y}" {extra}>{html.escape(str(text))}</text>\n'
        )

    def svg(self) -> str:
        return "".join(self._parts) + "</svg>\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        usage=USAGE,
        add_help=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--fonttype", default="Verdana")
    parser.add_argument("--width", type=int, default=1200, dest="imagewidth")
    parser.add_argument("--height", type=int, default=16, dest="frameheight")
    parser.add_argument("--encoding")
    parser.add_argument("--fontsize", type=float, default=12)
    parser.add_argument("--fontwidth", type=float, default=0.59)
    parser.add_argument("--minwidth", default="0.1")
    parser.add_argument("--title", default="", dest="titletext")
    parser.add_argument("--subtitle", default="", dest="subtitletext")
    parser.add_argument("--nametype", default="Function:")
    parser.add_argument("--countname", default="samples")
    parser.add_argument("--nameattr")
    parser.add_argument("--total", type=float, dest="timemax")
    parser.add_argument("--factor", type=float, default=1)
    parser.add_argument("--colors", "--color", default="hot")
    parser.add_argument("--bgcolors", default="")
    parser.add_argument("--hash", action="store_true")
    parser.add_argument("--random", action="store_true", dest="rand")
    parser.add_argument("--cp", action="store_true", dest="palette")
    parser.add_argument("--reverse", action="store_true", dest="stackreverse")
    parser.add_argument("--inverted", action="store_true")
    parser.add_argument("--flamechart", action="store_true")
    parser.add_argument("--negate", action="store_true")
    parser.add_argument("--notes", default="", dest="notestext")
    parser.add_argument("--help", action="store_true")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    if args.help:
        sys.stderr.write(USAGE % {"prog": sys.argv[0]})
        raise SystemExit(0)
    return args


def read_nameattrs(filename: str | None) -> dict[str, dict[str, str]]:
    if not filename:
        return {}
    attrs: dict[str, dict[str, str]] = {}
    with open(filename, encoding="utf-8") as attrfh:
        for line in attrfh:
            line = line.rstrip("\n")
            parts = line.split("\t", 1)
            if len(parts) != 2:
                raise SystemExit(f"Invalid format in {filename}")
            funcname, attrstr = parts
            value: dict[str, str] = {}
            for item in attrstr.split("\t"):
                pair = item.split("=", 1)
                if len(pair) == 2:
                    value[pair[0]] = pair[1]
            attrs[funcname] = value
    return attrs


def namehash(name: str) -> float:
    name = re.sub(r".(.*?)`", "", name, count=1)
    vector = 0.0
    weight = 1.0
    max_value = 1.0
    mod = 10
    for char in name:
        i = ord(char) % mod
        vector += (i / (mod - 1)) * weight
        max_value += weight
        weight *= 0.70
        mod += 1
        if mod > 12:
            break
    return 1 - vector / max_value


def sum_namehash(name: str) -> int:
    return sum(ord(char) for char in name) & 0xFFFFFFFF


def random_namehash(name: str) -> float:
    return random.Random(sum_namehash(name)).random()


def color(kind: str | None, use_hash: bool, use_random: bool, name: str) -> str:
    if use_hash:
        v1 = namehash(name)
        v2 = v3 = namehash(name[::-1])
    elif use_random:
        v1 = random.random()
        v2 = random.random()
        v3 = random.random()
    else:
        v1 = random_namehash(name)
        v2 = random_namehash(name)
        v3 = random_namehash(name)

    if kind == "hot":
        return f"rgb({205 + int(50 * v3)},{int(230 * v1)},{int(55 * v2)})"
    if kind == "mem":
        return f"rgb(0,{190 + int(50 * v2)},{int(210 * v1)})"
    if kind == "io":
        r = 80 + int(60 * v1)
        return f"rgb({r},{r},{190 + int(55 * v2)})"

    if kind == "java":
        if re.search(r"_\[j\]$", name):
            kind = "green"
        elif re.search(r"_\[i\]$", name):
            kind = "aqua"
        elif re.search(r"^L?(java|javax|jdk|net|org|com|io|sun)/", name):
            kind = "green"
        elif ":::" in name:
            kind = "green"
        elif "::" in name:
            kind = "yellow"
        elif re.search(r"_\[k\]$", name):
            kind = "orange"
        else:
            kind = "red"
    if kind == "python":
        if "::" in name:
            kind = "yellow"
        elif "Python" in name or ".py" in name:
            kind = "green"
        elif re.search(r"_\[k\]$", name):
            kind = "orange"
        else:
            kind = "red"
    if kind == "js":
        if re.search(r"_\[j\]$", name):
            kind = "green" if "/" in name else "aqua"
        elif "::" in name:
            kind = "yellow"
        elif re.search(r"/.*\.js", name):
            kind = "green"
        elif ":" in name:
            kind = "aqua"
        elif re.search(r"^ $", name):
            kind = "green"
        elif re.search(r"_\[k\]", name):
            kind = "orange"
        else:
            kind = "red"
    if kind == "wakeup":
        kind = "aqua"
    if kind == "chain":
        kind = "aqua" if re.search(r"_\[w\]", name) else "blue"

    if kind == "red":
        r = 200 + int(55 * v1)
        x = 50 + int(80 * v1)
        return f"rgb({r},{x},{x})"
    if kind == "green":
        g = 200 + int(55 * v1)
        x = 50 + int(60 * v1)
        return f"rgb({x},{g},{x})"
    if kind == "blue":
        b = 205 + int(50 * v1)
        x = 80 + int(60 * v1)
        return f"rgb({x},{x},{b})"
    if kind == "yellow":
        x = 175 + int(55 * v1)
        b = 50 + int(20 * v1)
        return f"rgb({x},{x},{b})"
    if kind == "purple":
        x = 190 + int(65 * v1)
        g = 80 + int(60 * v1)
        return f"rgb({x},{g},{x})"
    if kind == "aqua":
        r = 50 + int(60 * v1)
        g = 165 + int(55 * v1)
        b = 165 + int(55 * v1)
        return f"rgb({r},{g},{b})"
    if kind == "orange":
        r = 190 + int(65 * v1)
        g = 90 + int(65 * v1)
        return f"rgb({r},{g},0)"
    return "rgb(0,0,0)"


def color_scale(value: float, max_value: float, negate: bool) -> str:
    r = g = b = 255
    value = -value if negate else value
    if value > 0:
        g = b = int(210 * (max_value - value) / max_value)
    elif value < 0:
        r = g = int(210 * (max_value + value) / max_value)
    return f"rgb({r},{g},{b})"


def read_palette(pal_file: str) -> dict[str, str]:
    palette_map: dict[str, str] = {}
    if os.path.exists(pal_file):
        with open(pal_file, encoding="utf-8") as file:
            for line in file:
                if "->" in line:
                    key, value = line.rstrip("\n").split("->", 1)
                    palette_map[key] = value
    return palette_map


def write_palette(pal_file: str, palette_map: dict[str, str]) -> None:
    with open(pal_file, "w", encoding="utf-8") as file:
        for key in sorted(palette_map):
            file.write(f"{key}->{palette_map[key]}\n")


def interactive_block(
    bgcolor1: str,
    bgcolor2: str,
    fonttype: str,
    fontsize: float,
    titlesize: float,
    black: str,
    vdgrey: str,
    nametype: str,
    searchcolor: str,
) -> str:
    nametype_json = json.dumps(nametype + " ")
    searchcolor_json = json.dumps(searchcolor)
    return f"""<defs>
	<linearGradient id="background" y1="0" y2="1" x1="0" x2="0" >
		<stop stop-color="{bgcolor1}" offset="5%" />
		<stop stop-color="{bgcolor2}" offset="95%" />
	</linearGradient>
</defs>
<style type="text/css">
	text {{ font-family:{fonttype}; font-size:{fontsize:g}px; fill:{black}; }}
	#search, #ignorecase {{ opacity:0.1; cursor:pointer; }}
	#search:hover, #search.show, #ignorecase:hover, #ignorecase.show {{ opacity:1; }}
	#subtitle {{ text-anchor:middle; fill:{vdgrey}; }}
	#title {{ text-anchor:middle; font-size:{titlesize:g}px}}
	#unzoom {{ cursor:pointer; }}
	#frames > *:hover {{ stroke:black; stroke-width:0.5; cursor:pointer; }}
	.hide {{ display:none; }}
	.parent {{ opacity:0.5; }}
</style>
<script type="text/ecmascript">
<![CDATA[
	"use strict";
	var details, searchbtn, unzoombtn, matchedtxt, ignorecaseBtn, currentSearchTerm, ignorecase;
	function init(evt) {{
		details = document.getElementById("details").firstChild;
		searchbtn = document.getElementById("search");
		ignorecaseBtn = document.getElementById("ignorecase");
		unzoombtn = document.getElementById("unzoom");
		matchedtxt = document.getElementById("matched");
		currentSearchTerm = null;
		ignorecase = false;
		window.addEventListener("click", function(e) {{
			var target = find_group(e.target);
			if (target) zoom(target);
			else if (e.target.id == "unzoom") clearzoom();
			else if (e.target.id == "search") search_prompt();
			else if (e.target.id == "ignorecase") toggle_ignorecase();
		}}, false);
		window.addEventListener("mouseover", function(e) {{
			var target = find_group(e.target);
			if (target) details.nodeValue = {nametype_json} + g_to_text(target);
		}}, false);
		window.addEventListener("mouseout", function(e) {{
			if (find_group(e.target)) details.nodeValue = ' ';
		}}, false);
		window.addEventListener("keydown", function(e) {{
			if (e.keyCode === 114 || (e.ctrlKey && e.keyCode === 70)) {{
				e.preventDefault();
				search_prompt();
			}} else if (e.ctrlKey && e.keyCode === 73) {{
				e.preventDefault();
				toggle_ignorecase();
			}}
		}}, false);
	}}
	function find_child(node, selector) {{
		var children = node.querySelectorAll(selector);
		if (children.length) return children[0];
	}}
	function find_group(node) {{
		if (!node || !node.parentElement) return;
		if (node.parentElement.id == "frames") return node;
		return find_group(node.parentElement);
	}}
	function g_to_text(e) {{
		var title = find_child(e, "title");
		return title ? title.firstChild.nodeValue : "";
	}}
	function g_to_func(e) {{
		return g_to_text(e).replace(/ \\([^)]*\\)$/, "");
	}}
	function orig_save(e, attr, val) {{
		if (e.attributes["_orig_" + attr] != undefined) return;
		if (e.attributes[attr] == undefined) return;
		if (val == undefined) val = e.attributes[attr].value;
		e.setAttribute("_orig_" + attr, val);
	}}
	function orig_load(e, attr) {{
		if (e.attributes["_orig_" + attr] == undefined) return;
		e.attributes[attr].value = e.attributes["_orig_" + attr].value;
		e.removeAttribute("_orig_" + attr);
	}}
	function update_text(e) {{
		var r = find_child(e, "rect");
		var t = find_child(e, "text");
		if (!r || !t) return;
		var w = parseFloat(r.attributes.width.value) - 3;
		var txt = g_to_func(e);
		t.attributes.x.value = parseFloat(r.attributes.x.value) + 3;
		if (w < 24) {{
			t.textContent = "";
			return;
		}}
		t.textContent = txt;
		while (t.getComputedTextLength && t.getComputedTextLength() > w && txt.length > 2) {{
			txt = txt.substring(0, txt.length - 2);
			t.textContent = txt + "..";
		}}
	}}
	function unzoom() {{
		unzoombtn.classList.add("hide");
		var el = document.getElementById("frames").children;
		for (var i = 0; i < el.length; i++) {{
			el[i].classList.remove("parent");
			el[i].classList.remove("hide");
			var kids = el[i].querySelectorAll("rect,text");
			for (var k = 0; k < kids.length; k++) {{
				orig_load(kids[k], "x");
				orig_load(kids[k], "width");
			}}
			update_text(el[i]);
		}}
		search();
	}}
	function clearzoom() {{ unzoom(); }}
	function zoom(node) {{
		var rect = find_child(node, "rect");
		if (!rect) return;
		unzoom();
		var xmin = parseFloat(rect.attributes.x.value);
		var width = parseFloat(rect.attributes.width.value);
		var xmax = xmin + width;
		var svg = document.getElementsByTagName("svg")[0];
		var ratio = (svg.width.baseVal.value - 20) / width;
		unzoombtn.classList.remove("hide");
		var el = document.getElementById("frames").children;
		for (var i = 0; i < el.length; i++) {{
			var r = find_child(el[i], "rect");
			if (!r) continue;
			var x = parseFloat(r.attributes.x.value);
			var w = parseFloat(r.attributes.width.value);
			if (x + w < xmin || x > xmax) {{
				el[i].classList.add("hide");
				continue;
			}}
			var kids = el[i].querySelectorAll("rect,text");
			for (var k = 0; k < kids.length; k++) {{
				if (kids[k].attributes.x) {{
					orig_save(kids[k], "x");
					kids[k].attributes.x.value = (parseFloat(kids[k].attributes.x.value) - xmin) * ratio + 10;
				}}
				if (kids[k].attributes.width) {{
					orig_save(kids[k], "width");
					kids[k].attributes.width.value = parseFloat(kids[k].attributes.width.value) * ratio;
				}}
			}}
			update_text(el[i]);
		}}
		search();
	}}
	function toggle_ignorecase() {{
		ignorecase = !ignorecase;
		if (ignorecase) ignorecaseBtn.classList.add("show");
		else ignorecaseBtn.classList.remove("show");
		reset_search();
		search();
	}}
	function reset_search() {{
		var el = document.querySelectorAll("#frames rect");
		for (var i = 0; i < el.length; i++) orig_load(el[i], "fill");
		searchbtn.classList.remove("show");
		matchedtxt.classList.add("hide");
	}}
	function search_prompt() {{
		if (currentSearchTerm === null) {{
			var term = prompt("Enter a search term (regexp allowed, eg: ^ext4_)" +
				(ignorecase ? ", ignoring case" : "") +
				"\\nPress Ctrl-i to toggle case sensitivity", "");
			if (term != null) search(term);
		}} else {{
			currentSearchTerm = null;
			reset_search();
		}}
	}}
	function search(term) {{
		if (term) currentSearchTerm = term;
		if (currentSearchTerm === null) return;
		var re = new RegExp(currentSearchTerm, ignorecase ? "i" : "");
		var el = document.getElementById("frames").children;
		var matched = 0;
		for (var i = 0; i < el.length; i++) {{
			var rect = find_child(el[i], "rect");
			if (!rect) continue;
			orig_load(rect, "fill");
			if (g_to_func(el[i]).match(re)) {{
				orig_save(rect, "fill");
				rect.attributes.fill.value = {searchcolor_json};
				matched++;
			}}
		}}
		if (matched) {{
			searchbtn.classList.add("show");
			searchbtn.firstChild.nodeValue = "Reset Search";
			matchedtxt.classList.remove("hide");
			matchedtxt.firstChild.nodeValue = "Matched frames: " + matched;
		}}
	}}
]]>
</script>
"""


def flow(
    nodes: dict[tuple[str, int, float], dict[str, float]],
    tmp: dict[tuple[str, int], dict[str, float]],
    last: list[str],
    this: list[str],
    value: float,
    delta: float | None,
) -> list[str]:
    len_a = len(last) - 1
    len_b = len(this) - 1

    i = 0
    while i <= len_a:
        if i > len_b or last[i] != this[i]:
            break
        i += 1
    len_same = i

    for i in range(len_a, len_same - 1, -1):
        key = (last[i], i)
        entry = tmp.get(key, {})
        node: dict[str, float] = {}
        if "stime" in entry:
            node["stime"] = entry["stime"]
        if "delta" in entry:
            node["delta"] = entry["delta"]
        nodes[(last[i], i, value)] = node
        tmp.pop(key, None)

    for i in range(len_same, len_b + 1):
        key = (this[i], i)
        entry = tmp.setdefault(key, {})
        entry["stime"] = value
        if delta is not None:
            entry["delta"] = entry.get("delta", 0) + (delta if i == len_b else 0)

    return this


def parse_count(text: str) -> float:
    value = float(text)
    return int(value) if value == int(value) else value


def rounded_int(value: float) -> int:
    if value >= 0:
        return int(math.floor(value + 0.5))
    return int(math.ceil(value - 0.5))


def strip_annotation(func: str) -> str:
    return re.sub(r"_\[[kwij]\]$", "", func)


def main() -> int:
    args = parse_args()
    if args.flamechart and args.titletext == "":
        args.titletext = "Flame Chart"
    if args.titletext == "":
        args.titletext = "Icicle Graph" if args.inverted else "Flame Graph"

    nameattrs = read_nameattrs(args.nameattr)

    if re.search(r"[<>]", args.notestext):
        raise SystemExit("Notes string can't contain < or >")

    minwidth_match = re.match(r"^([0-9.]+)%?$", args.minwidth)
    if not minwidth_match:
        print(f"Value '{args.minwidth}' is invalid for minwidth, expected a float.", file=sys.stderr)
        sys.stderr.write(USAGE % {"prog": sys.argv[0]})
        raise SystemExit(2)
    minwidth_f = float(minwidth_match.group(1))

    bgcolors = args.bgcolors
    if bgcolors == "":
        if args.colors == "mem":
            bgcolors = "green"
        elif re.match(r"^(io|wakeup|chain)$", args.colors):
            bgcolors = "blue"
        elif re.match(r"^(red|green|blue|aqua|yellow|purple|orange)$", args.colors):
            bgcolors = "grey"
        else:
            bgcolors = "yellow"

    if bgcolors == "yellow":
        bgcolor1, bgcolor2 = "#eeeeee", "#eeeeb0"
    elif bgcolors == "blue":
        bgcolor1, bgcolor2 = "#eeeeee", "#e0e0ff"
    elif bgcolors == "green":
        bgcolor1, bgcolor2 = "#eef2ee", "#e0ffe0"
    elif bgcolors == "grey":
        bgcolor1, bgcolor2 = "#f8f8f8", "#e8e8e8"
    elif re.match(r"^#......$", bgcolors):
        bgcolor1 = bgcolor2 = bgcolors
    else:
        raise SystemExit(f'Unrecognized bgcolor option "{bgcolors}"')

    nodes: dict[tuple[str, int, float], dict[str, float]] = {}
    tmp: dict[tuple[str, int], dict[str, float]] = {}

    data: list[str] = []
    for line in fileinput.input(args.files if args.files else ("-",), encoding="utf-8"):
        line = line.rstrip("\n")
        if args.stackreverse:
            match = re.match(r"^(.*)\s+?(\d+(?:\.\d*)?)$", line)
            if not match:
                data.insert(0, line)
                continue
            stack, samples = match.group(1), match.group(2)
            match2 = re.match(r"^(.*)\s+?(\d+(?:\.\d*)?)$", stack)
            if match2:
                data.insert(0, ";".join(reversed(match2.group(1).split(";"))) + f" {match2.group(2)} {samples}")
            else:
                data.insert(0, ";".join(reversed(stack.split(";"))) + f" {samples}")
        else:
            data.insert(0, line)

    sorted_data = list(reversed(data)) if args.flamechart else sorted(data)
    last: list[str] = []
    time = 0.0
    delta: float | None = None
    ignored = 0
    maxdelta = 1.0

    for line in sorted_data:
        match = re.match(r"^(.*)\s+?(\d+(?:\.\d*)?)$", line)
        if not match:
            ignored += 1
            continue

        stack = match.group(1)
        samples = parse_count(match.group(2))
        samples2: float | None = None
        match2 = re.match(r"^(.*)\s+?(\d+(?:\.\d*)?)$", stack)
        if match2:
            samples2 = samples
            stack = match2.group(1)
            samples = parse_count(match2.group(2))

        delta = None
        if samples2 is not None:
            delta = samples2 - samples
            maxdelta = max(abs(delta), maxdelta)

        if args.colors == "chain":
            parts = stack.split(";--;")
            stack = parts.pop(0) + ";--;"
            for idx, part in enumerate(parts):
                part = part.replace(";", "_[w];")
                part += "_[w]"
                parts[idx] = part
            stack += ";--;".join(parts)

        last = flow(nodes, tmp, last, [""] + stack.split(";"), time, delta)
        time += samples2 if samples2 is not None else samples

    flow(nodes, tmp, last, [], time, delta)

    if args.countname == "samples" and time < 100:
        print(f"Stack count is low ({time:g}). Did something go wrong?", file=sys.stderr)
    if ignored:
        print(f"Ignored {ignored} lines with invalid format", file=sys.stderr)
    if not time:
        print("ERROR: No stack counts found", file=sys.stderr)
        imageheight = args.fontsize * 5
        im = SVG(args.encoding, args.notestext)
        im.header(args.imagewidth, imageheight)
        im.string_ttf(None, int(args.imagewidth / 2), args.fontsize * 2, "ERROR: No valid input provided to flamegraph.py.")
        sys.stdout.write(im.svg())
        return 2

    timemax = args.timemax
    if timemax and timemax < time:
        if timemax / time > 0.02:
            print(f"Specified --total {timemax:g} is less than actual total {time:g}, so ignored", file=sys.stderr)
        timemax = None
    timemax = timemax or time

    widthpertime = (args.imagewidth - 20) / timemax
    if args.minwidth.endswith("%"):
        minwidth_time = timemax * minwidth_f / 100
    else:
        minwidth_time = minwidth_f / widthpertime

    depthmax = 0
    for node_id in list(nodes):
        func, depth, etime = node_id
        stime = nodes[node_id].get("stime")
        if stime is None:
            raise SystemExit(f"missing start for {func};{depth};{etime:g}")
        if (etime - stime) < minwidth_time:
            del nodes[node_id]
            continue
        depthmax = max(depth, depthmax)

    ypad1 = args.fontsize * 3
    ypad2 = args.fontsize * 2 + 10
    ypad3 = args.fontsize * 2
    xpad = 10
    framepad = 1
    imageheight = ((depthmax + 1) * args.frameheight) + ypad1 + ypad2
    if args.subtitletext != "":
        imageheight += ypad3
    titlesize = args.fontsize + 5

    im = SVG(args.encoding, args.notestext)
    black = im.color_allocate(0, 0, 0)
    vdgrey = im.color_allocate(160, 160, 160)
    dgrey = im.color_allocate(200, 200, 200)
    im.header(args.imagewidth, imageheight)
    im.include(
        interactive_block(
            bgcolor1,
            bgcolor2,
            args.fonttype,
            args.fontsize,
            titlesize,
            black,
            vdgrey,
            args.nametype,
            "rgb(230,0,230)",
        )
    )
    im.filled_rectangle(0, 0, args.imagewidth, imageheight, "url(#background)")
    im.string_ttf("title", int(args.imagewidth / 2), args.fontsize * 2, args.titletext)
    if args.subtitletext != "":
        im.string_ttf("subtitle", int(args.imagewidth / 2), args.fontsize * 4, args.subtitletext)
    im.string_ttf("details", xpad, imageheight - (ypad2 / 2), " ")
    im.string_ttf("unzoom", xpad, args.fontsize * 2, "Reset Zoom", 'class="hide"')
    im.string_ttf("search", args.imagewidth - xpad - 100, args.fontsize * 2, "Search")
    im.string_ttf("ignorecase", args.imagewidth - xpad - 16, args.fontsize * 2, "ic")
    im.string_ttf("matched", args.imagewidth - xpad - 100, imageheight - (ypad2 / 2), " ")

    palette_map = read_palette("palette.map") if args.palette else {}

    def color_map(func: str) -> str:
        if func not in palette_map:
            palette_map[func] = color(args.colors, args.hash, args.rand, func)
        return palette_map[func]

    im.group_start({"id": "frames"})
    for node_id, node in nodes.items():
        func, depth, etime = node_id
        original_func = func
        stime = node["stime"]
        node_delta = node.get("delta")

        if func == "" and depth == 0:
            etime = timemax

        x1 = xpad + stime * widthpertime
        x2 = xpad + etime * widthpertime
        if not args.inverted:
            y1 = imageheight - ypad2 - (depth + 1) * args.frameheight + framepad
            y2 = imageheight - ypad2 - depth * args.frameheight
        else:
            y1 = ypad1 + depth * args.frameheight
            y2 = ypad1 + (depth + 1) * args.frameheight - framepad

        samples = rounded_int((etime - stime) * args.factor)
        samples_txt = f"{samples:,}"

        if func == "" and depth == 0:
            info = f"all ({samples_txt} {args.countname}, 100%)"
        else:
            pct = f"{(100 * samples) / (timemax * args.factor):.2f}"
            escaped_func = strip_annotation(func)
            if node_delta is None:
                info = f"{escaped_func} ({samples_txt} {args.countname}, {pct}%)"
            else:
                d = -node_delta if args.negate else node_delta
                deltapct = f"{(100 * d) / (timemax * args.factor):.2f}"
                if d > 0:
                    deltapct = "+" + deltapct
                info = f"{escaped_func} ({samples_txt} {args.countname}, {pct}%; {deltapct}%)"

        group_attr = dict(nameattrs.get(original_func, {}))
        group_attr.setdefault("title", info)
        im.group_start(group_attr)

        if func == "--":
            fill = vdgrey
        elif func == "-":
            fill = dgrey
        elif node_delta is not None:
            fill = color_scale(node_delta, maxdelta, args.negate)
        elif args.palette:
            fill = color_map(func)
        else:
            fill = color(args.colors, args.hash, args.rand, func)

        im.filled_rectangle(x1, y1, x2, y2, fill, 'rx="2" ry="2"')

        chars = int((x2 - x1) / (args.fontsize * args.fontwidth))
        text = ""
        if chars >= 3:
            clean_func = strip_annotation(func)
            text = clean_func[:chars]
            if chars < len(clean_func):
                text = text[:-2] + ".."
        im.string_ttf(None, x1 + 3, 3 + (y1 + y2) / 2, text)

        im.group_end(group_attr)
    im.group_end()

    sys.stdout.write(im.svg())

    if args.palette:
        write_palette("palette.map", palette_map)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
