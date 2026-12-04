#!/usr/bin/env python3
"""Assemble layers/*.png into a layered PSD (3840 x 2160) that Pixelmator Pro
opens with every layer intact; File > Save there produces a native .pxd.

Pipeline: python3 generate.py && node render_layers.js && python3 build_psd.py
"""
import json
import subprocess

names = json.load(open("layers.json"))
cmd = ["convert", "layers/00-composite.png"]          # first image = merged preview
for i, name in enumerate(names, 1):
    trim = [] if i == 1 else ["-trim"]                 # tight layer bounds, keep offsets
    cmd += ["(", f"layers/layer-{i:02d}.png", *trim, "-set", "label", name, ")"]
cmd += ["-units", "PixelsPerInch", "-density", "144", "-compress", "RLE",
        "wheel-of-24-uhd.psd"]
subprocess.run(cmd, check=True)
print("wrote wheel-of-24-uhd.psd with", len(names), "layers")
