#!/usr/bin/env python3
"""AquaMind reel - step 2: assemble the final 60 s, 1080x1920 reel with ffmpeg.

  python3 assemble.py --logo assets/aquamind_logo.png            # real clips from ./clips
  python3 assemble.py --logo my_logo.png --placeholder           # layout test, no AI clips needed

Needs: ffmpeg in PATH, Python 3 + Pillow (pip install pillow).
The logo is only scaled uniformly (never redrawn, recoloured or stretched). The turquoise glow is a
separate soft layer placed BEHIND it. Use a PNG with a transparent background (or a logo on pure black).
"""
import argparse, os, subprocess, sys, shutil, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np

W, H, FPS = 1080, 1920, 30
TURQUOISE = (46, 196, 182)
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "assets", "WorkSans.ttf")

CARD_SEC = 3.4
TIMELINE = [  # (kind, payload, seconds)  -> total 60.0 s, ending starts at 52.0 s
    ("scene", [("s1_reservoir", 7)], 7),
    ("card", "Tunisia is facing growing water scarcity.", CARD_SEC),
    ("scene", [("s2_flood", 7)], 7),
    ("card", "Too much water is lost through inefficient irrigation.", CARD_SEC),
    ("scene", [("s3a_leak", 4), ("s3b_evaporation", 3)], 7),
    ("card", "Every wasted drop increases pressure on limited resources.", CARD_SEC),
    ("scene", [("s4_farmer", 7)], 7),
    ("card", "Farmers need better information to make better decisions.", CARD_SEC),
    ("scene", [("s5a_sensor", 3), ("s5b_drip", 2), ("s5c_dashboard", 2)], 7),
    ("card", "Precision irrigation can help use water more intelligently.", CARD_SEC),
    ("ending", None, 8),
]

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg failed:\n" + " ".join(cmd) + "\n" + r.stderr[-1500:])

def font(size, weight=300):
    try:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_axes([weight])
        return f
    except Exception:
        return ImageFont.truetype("DejaVuSans.ttf", size)

def wrap(draw, text, f, max_w):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines

def draw_centered(draw, lines, f, cy, fill, spacing=1.4, tracking=0):
    lh = f.size * spacing
    y = cy - lh * (len(lines) - 1) / 2
    for ln in lines:
        if tracking:
            wtot = sum(draw.textlength(c, font=f) + tracking for c in ln) - tracking
            x = (W - wtot) / 2
            for c in ln:
                draw.text((x, y), c, font=f, fill=fill, anchor="lm"); x += draw.textlength(c, font=f) + tracking
        else:
            draw.text((W / 2, y), ln, font=f, fill=fill, anchor="mm")
        y += lh

def make_card(text, path):
    im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    f = font(54, 300)
    draw_centered(d, wrap(d, text, f, 800), f, H * 0.5, (255, 255, 255))
    im.save(path)

def prepare_logo(logo_path, tmp):
    logo = Image.open(logo_path).convert("RGBA")
    a = np.array(logo)[:, :, 3]
    if a.min() > 250:  # no transparency
        rgb = np.array(logo.convert("RGB")); corners = np.array([rgb[0, 0], rgb[0, -1], rgb[-1, 0], rgb[-1, -1]]).mean()
        if corners > 60:
            sys.exit("The logo has an opaque light background. Please supply the original logo as a PNG with a "
                     "transparent background (or on pure black) so it can be placed on black without editing it.")
    box = 700
    s = min(box / logo.width, box / logo.height)
    logo = logo.resize((round(logo.width * s), round(logo.height * s)), Image.LANCZOS)  # uniform scale only
    cx, cy = W // 2, 800
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pos = (cx - logo.width // 2, cy - logo.height // 2)
    layer.paste(logo, pos, logo)
    # glow plate: soft turquoise halo built from the logo's own silhouette
    mask = layer.split()[3]
    if a.min() > 250:  # opaque logo on black: use luminance as silhouette
        mask = layer.convert("L")
    g1 = mask.filter(ImageFilter.GaussianBlur(26)); g2 = mask.filter(ImageFilter.GaussianBlur(80))
    g = ImageChops.add(g1.point(lambda v: int(v * 0.55)), g2.point(lambda v: int(v * 0.45)))
    glow = Image.merge("RGB", [g.point(lambda v, c=c: int(v * c / 255)) for c in TURQUOISE])
    glow.save(os.path.join(tmp, "glow.png")); layer.save(os.path.join(tmp, "logo.png"))

def make_end_text(path, name_text=True):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if name_text:
        draw_centered(d, ["AQUAMIND"], font(80, 500), 1190, (255, 255, 255, 255), tracking=16)
    f = font(36, 300)
    lines = wrap(d, "Every Drop Counts. Every Decision Matters.", f, 900)
    draw_centered(d, lines, f, (1290 if name_text else 1160) + (len(lines) - 1) * 24, (230, 230, 230, 255))
    im.save(path)

def make_placeholder(path, sid, dur):
    label = os.path.join(os.path.dirname(path), f"{sid}.label.png")
    im = Image.new("RGBA", (720, 1280), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((360, 640), f"PLACEHOLDER\n{sid}", font=font(48, 500), fill=(255, 255, 255, 200), anchor="mm", align="center")
    im.save(label)
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"gradients=s=720x1280:d={dur}:speed=0.03:c0=0x8a6a3a:c1=0x2a4a5a:c2=0x6a7a4a:nb_colors=3,fps={FPS}",
         "-i", label, "-filter_complex", "[0][1]overlay", "-t", str(dur), "-c:v", "libx264", "-pix_fmt", "yuv420p", path])

ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an"]

def build_scene(clips, seconds, out, clip_dir):
    inputs, chains = [], []
    for i, (cid, d) in enumerate(clips):
        p = os.path.join(clip_dir, cid + ".mp4")
        if not os.path.exists(p):
            sys.exit(f"Missing clip {p}. Run generate_clips.mjs first (or use --placeholder).")
        inputs += ["-i", p]
        chains.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,fps={FPS},"
                      f"tpad=stop_mode=clone:stop_duration=2,trim=duration={d},setpts=PTS-STARTPTS[v{i}]")
    cat = "".join(f"[v{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[c]"
    fade = f"[c]fade=t=in:st=0:d=0.5,fade=t=out:st={seconds-0.5}:d=0.5[o]"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains + [cat, fade]), "-map", "[o]",
         "-frames:v", str(round(seconds * FPS)), *ENC, out])

def build_card(png, seconds, out):
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", png,
         "-vf", f"fade=t=in:st=0.5:d=0.7,fade=t=out:st={seconds-1.2}:d=0.7", "-frames:v", str(round(seconds * FPS)), *ENC, out])

def build_ending(tmp, seconds, out):
    g, l, t = (os.path.join(tmp, n) for n in ("glow.png", "logo.png", "endtext.png"))
    fc = ("[0:v]format=rgb24,fade=t=in:st=1.4:d=3.2[g];[1:v]format=rgba,fade=t=in:st=1.0:d=3.0:alpha=1[l];"
          "[g][l]overlay=format=auto[gl];[2:v]format=rgba,fade=t=in:st=4.6:d=1.0:alpha=1[t];"
          f"[gl][t]overlay=format=auto,fade=t=out:st={seconds-0.7}:d=0.7,format=yuv420p[o]")
    run(["ffmpeg", "-v", "error", "-y", *sum((["-loop", "1", "-framerate", str(FPS), "-i", p] for p in (g, l, t)), []),
         "-filter_complex", fc, "-map", "[o]", "-frames:v", str(round(seconds * FPS)), *ENC, out])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logo", required=True, help="original AquaMind logo (PNG, transparent background)")
    ap.add_argument("--clips", default=os.path.join(HERE, "clips"))
    ap.add_argument("--music", default=os.path.join(HERE, "assets", "song_60s.m4a"))
    ap.add_argument("--out", default=os.path.join(HERE, "AquaMind_reel.mp4"))
    ap.add_argument("--no-name-text", action="store_true", help="omit the separate AQUAMIND text (the logo already contains the name)")
    ap.add_argument("--placeholder", action="store_true", help="use dummy clips to preview timing/typography")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg not found in PATH")
    tmp = tempfile.mkdtemp(prefix="aquamind_")
    clip_dir = os.path.join(tmp, "ph") if a.placeholder else a.clips
    if a.placeholder:
        os.makedirs(clip_dir)
        for kind, payload, _ in TIMELINE:
            if kind == "scene":
                for cid, d in payload: make_placeholder(os.path.join(clip_dir, cid + ".mp4"), cid, d)
    prepare_logo(a.logo, tmp); make_end_text(os.path.join(tmp, "endtext.png"), not a.no_name_text)
    parts = []
    for i, (kind, payload, sec) in enumerate(TIMELINE):
        out = os.path.join(tmp, f"seg{i:02d}.mp4"); parts.append(out)
        if kind == "scene": build_scene(payload, sec, out, clip_dir)
        elif kind == "card":
            png = os.path.join(tmp, f"card{i:02d}.png"); make_card(payload, png); build_card(png, sec, out)
        else: build_ending(tmp, sec, out)
        print(f"[{i+1}/{len(TIMELINE)}] {kind} done")
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    video = os.path.join(tmp, "video.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video])
    run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", a.music, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-t", "60", "-movflags", "+faststart", a.out])
    print("Done ->", a.out)

if __name__ == "__main__":
    main()
