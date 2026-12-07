#!/usr/bin/env python3
"""Entry point for the Astral Age Sprint bounty (make.fun).

The judge sees one image: the sheet of 8 stills from video.mp4
(keyframes.jpg), made with the exact ffmpeg commands in RULES.txt.
This program copies that sheet to the output path and prints it.
Standard library only.
"""

import os
import shutil

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
shutil.copyfile(src, out)
print(out)
