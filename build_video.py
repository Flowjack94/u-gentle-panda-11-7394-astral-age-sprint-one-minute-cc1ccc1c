#!/usr/bin/env python3
"""Build the Astral Age pilot video from its eight original scenes.

Astral Age Sprint: One Minute of Star Magic (make.fun).
The entry is an original 80s New Age space magic fantasy pilot:
a hooded traveller in a violet cloak crosses a chrome plain under a
nebula sky, wakes a sigil, and walks on toward the dawn.

This program assembles video.mp4 from the eight scene images in
scenes/ (each generated for this entry, original characters and
artwork, nothing borrowed) plus an original synth-pad soundtrack
synthesised with ffmpeg from plain sine tones -- no sampled music.

Layout: 8 shots x 8 s, joined with 0.6 s crossfades -> 59.8 s total,
vertical 1080x1920, 30 fps, H.264 + AAC. Each shot slowly zooms in,
so every sampled still is a frame of a shot that plays. The title
card "ASTRAL AGE" opens the first shot; "TO BE CONTINUED" closes
the last two seconds.

Run from the repository root:  python3 build_video.py
Requires: ffmpeg / ffprobe on PATH.
Outputs: video.mp4 (and prints its duration, size and resolution).
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = [os.path.join(HERE, "scenes", "scene%d.webp" % i) for i in range(1, 9)]
OUT = os.path.join(HERE, "video.mp4")

SHOT = 8.0          # seconds per shot
XFADE = 0.6         # seconds of crossfade between shots
FPS = 30
W, H = 1080, 1920
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Original soundtrack: two slow synth-pad chords (Am9 -> Fmaj7),
# built from sine oscillators only. Frequencies in Hz.
CHORD_A = [110.00, 164.81, 220.00, 246.94, 329.63]   # A2 E3 A3 B3 E4
CHORD_B = [87.31, 110.00, 164.81, 220.00, 261.63]    # F2 A2 E3 A3 C4
SHIMMER = 880.00


def run(cmd, **kw):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def build_shot_clips(workdir):
    """Render each scene into an 8 s clip with a slow inward zoom."""
    clips = []
    for i, scene in enumerate(SCENES):
        clip = os.path.join(workdir, "shot%d.mp4" % i)
        # zoompan: 240 frames at 30 fps; gentle 1.00 -> 1.08 push-in.
        vf = (
            "scale=1080:1920,"
            "zoompan=z='1.0+0.08*on/240':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            "d=240:s=1080x1920:fps=30"
        )
        run([
            "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", scene,
            "-vf", vf, "-t", str(SHOT),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-an", clip,
        ])
        clips.append(clip)
    return clips


def build_pad(workdir):
    """Synthesise the ambient pad: two chords + a faint shimmer."""
    pad = os.path.join(workdir, "pad.wav")
    total = SHOT * len(SCENES) - XFADE * (len(SCENES) - 1)  # 59.8 s
    half = total / 2.0
    inputs = []
    filters = []
    # Chord A for the first half, chord B for the second half.
    for j, freq in enumerate(CHORD_A):
        inputs += ["-f", "lavfi", "-t", str(half),
                   "-i", "sine=frequency=%s:sample_rate=48000" % freq]
        filters.append("[%d:a]volume=0.10,tremolo=f=0.10:d=0.4[a%d]" % (j, j))
    for k, freq in enumerate(CHORD_B):
        idx = len(CHORD_A) + k
        inputs += ["-f", "lavfi", "-t", str(total - half),
                   "-i", "sine=frequency=%s:sample_rate=48000" % freq]
        filters.append("[%d:a]volume=0.10,tremolo=f=0.10:d=0.4,adelay=%d|%d[b%d]"
                       % (idx, int(half * 1000), int(half * 1000), k))
    idx = len(CHORD_A) + len(CHORD_B)
    inputs += ["-f", "lavfi", "-t", str(total),
               "-i", "sine=frequency=%s:sample_rate=48000" % SHIMMER]
    filters.append("[%d:a]volume=0.012,tremolo=f=0.1:d=0.5[s]" % idx)
    amix = "".join("[a%d]" % j for j in range(len(CHORD_A)))
    amix += "".join("[b%d]" % k for k in range(len(CHORD_B))) + "[s]"
    n = len(CHORD_A) + len(CHORD_B) + 1
    filters.append("%samix=inputs=%d:normalize=0,"
                   "aecho=0.8:0.7:60:0.3,lowpass=f=1200,"
                   "afade=t=in:st=0:d=2,afade=t=out:st=%.1f:d=2,"
                   "loudnorm=I=-16:TP=-1.5:LRA=11[out]" % (amix, n, total - 2))
    run(["ffmpeg", "-v", "error", "-y"] + inputs +
        ["-filter_complex", ";".join(filters),
         "-map", "[out]", "-t", str(total), pad])
    return pad, total


def main():
    for scene in SCENES:
        if not os.path.exists(scene):
            sys.exit("missing scene image: %s" % scene)
    workdir = os.path.join(HERE, ".build")
    os.makedirs(workdir, exist_ok=True)

    clips = build_shot_clips(workdir)
    pad, total = build_pad(workdir)

    # Crossfade the 8 clips into one stream, then add titles + audio.
    filt = []
    for i in range(len(clips)):
        filt.append("[%d:v]settb=AVTB,fps=%d[v%d]" % (i, FPS, i))
    cur = "v0"
    dur = SHOT
    for i in range(1, len(clips)):
        off = dur - XFADE
        filt.append("[%s][v%d]xfade=transition=fade:duration=%.1f:offset=%.1f[x%d]"
                    % (cur, i, XFADE, off, i))
        cur = "x%d" % i
        dur = dur + SHOT - XFADE
    filt.append(
        "[%s]fade=t=in:st=0:d=0.8,fade=t=out:st=%.1f:d=0.8,"
        "drawbox=x=0:y=h*0.30-40:w=iw:h=272:color=black@0.45:t=fill:"
        "enable='between(t,0.5,6.5)',"
        "drawtext=fontfile=%s:text='ASTRAL AGE':fontsize=110:fontcolor=white:"
        "borderw=3:bordercolor=black:x=(w-text_w)/2:y=h*0.30:"
        "enable='between(t,0.5,6.5)',"
        "drawtext=fontfile=%s:text='a pilot in eight visions':fontsize=42:"
        "fontcolor=white:borderw=2:bordercolor=black:x=(w-text_w)/2:y=h*0.30+150:"
        "enable='between(t,0.5,6.5)',"
        "drawtext=fontfile=%s:text='TO BE CONTINUED':fontsize=54:fontcolor=white:"
        "borderw=2:bordercolor=black:x=(w-text_w)/2:y=h*0.88:"
        "enable='between(t,%.1f,%.1f)'[vout]" % (cur, total - 0.8, FONT, FONT, FONT,
                                                 total - 2.0, total))
    inputs = []
    for clip in clips:
        inputs += ["-i", clip]
    inputs += ["-i", pad]
    run(["ffmpeg", "-v", "error", "-y"] + inputs +
        ["-filter_complex", ";".join(filt),
         "-map", "[vout]", "-map", "%d:a" % len(clips),
         "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "128k", "-shortest", OUT])

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=width,height,codec_name",
         "-of", "default=noprint_wrappers=1", OUT],
        capture_output=True, text=True, check=True)
    print(probe.stdout)
    print("wrote %s (%.1f s)" % (OUT, total))


if __name__ == "__main__":
    main()
